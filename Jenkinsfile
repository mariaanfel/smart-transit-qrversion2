
pipeline {
    agent any
    triggers {
    pollSCM('H/2 * * * *')
}

    environment {
        DOCKERHUB_USER = 'ouissamwiwi'
        IMAGE_TAG = 'latest'
    }

    
stages {
    stage('Checkout') {
        steps {
            git branch: 'main',
                url: 'https://github.com/mariaanfel/smart-transit-qrversion2'
        }
    }
    stage('Build') {
    steps {
        sh '''
            python3 -m venv /tmp/project-venv
            /tmp/project-venv/bin/pip install --no-cache-dir --timeout 120 --retries 10 -r requirements-dev.txt
        '''
    }
    }
    stage('Test') {
    steps {
        sh '''
            /tmp/project-venv/bin/python -m pytest -v
        '''
    }
    }
    stage('Build Docker Images') {
    steps {
        sh '''
            docker build -t ${DOCKERHUB_USER}/booking-service:${IMAGE_TAG} ./booking-service
            docker build -t ${DOCKERHUB_USER}/validation-service:${IMAGE_TAG} ./validation-service
            docker build -t ${DOCKERHUB_USER}/frontend:${IMAGE_TAG} ./frontend
        '''
    }
    }

stage('Tag Images') {
    steps {
        sh '''
            docker tag ${DOCKERHUB_USER}/booking-service:${IMAGE_TAG} ${DOCKERHUB_USER}/booking-service:${BUILD_NUMBER}
            docker tag ${DOCKERHUB_USER}/validation-service:${IMAGE_TAG} ${DOCKERHUB_USER}/validation-service:${BUILD_NUMBER}
            docker tag ${DOCKERHUB_USER}/frontend:${IMAGE_TAG} ${DOCKERHUB_USER}/frontend:${BUILD_NUMBER}
        '''
    }
    }
    stage('Push Images') {
    steps {
        withCredentials([usernamePassword(
            credentialsId: 'dockerhub-credentials',
            usernameVariable: 'DOCKER_USER',
            passwordVariable: 'DOCKER_TOKEN'
        )]) {
            sh '''
                echo "$DOCKER_TOKEN" | docker login -u "$DOCKER_USER" --password-stdin

                docker push ${DOCKERHUB_USER}/booking-service:${IMAGE_TAG}
                docker push ${DOCKERHUB_USER}/booking-service:${BUILD_NUMBER}

                docker push ${DOCKERHUB_USER}/validation-service:${IMAGE_TAG}
                docker push ${DOCKERHUB_USER}/validation-service:${BUILD_NUMBER}

                docker push ${DOCKERHUB_USER}/frontend:${IMAGE_TAG}
                docker push ${DOCKERHUB_USER}/frontend:${BUILD_NUMBER}

                docker logout
            '''
        }
    }
    }
    stage('Deploy') {
    steps {
        withCredentials([file(credentialsId: 'kubeconfig', variable: 'KUBECONFIG')]) {
            sh '''
                echo "Preparing Kubernetes deployment..."

                kubectl apply -f k8s/00-namespace.yaml
                kubectl apply -f k8s/config.yaml

                kubectl create configmap db-init \
                    --from-file=init.sql=database/init.sql \
                    -n smart-transit \
                    --dry-run=client -o yaml | kubectl apply -f -

                kubectl apply -f k8s/postgres.yaml
                kubectl rollout status deployment/postgres -n smart-transit --timeout=180s

                kubectl apply -f k8s/booking-service.yaml
                kubectl apply -f k8s/validation-service.yaml
                kubectl apply -f k8s/frontend.yaml

                kubectl set image deployment/booking-service \
                    booking-service=${DOCKERHUB_USER}/booking-service:${BUILD_NUMBER} \
                    -n smart-transit

                kubectl set image deployment/validation-service \
                    validation-service=${DOCKERHUB_USER}/validation-service:${BUILD_NUMBER} \
                    -n smart-transit

                kubectl set image deployment/frontend \
                    frontend=${DOCKERHUB_USER}/frontend:${BUILD_NUMBER} \
                    -n smart-transit

                kubectl rollout status deployment/booking-service -n smart-transit --timeout=180s
                kubectl rollout status deployment/validation-service -n smart-transit --timeout=180s
                kubectl rollout status deployment/frontend -n smart-transit --timeout=180s

                echo "Kubernetes deployment completed successfully."
            '''
        }
    }
}

}

}
