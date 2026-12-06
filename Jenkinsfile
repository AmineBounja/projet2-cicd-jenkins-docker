pipeline {
    agent any

    parameters {
        string(
            name: 'DOCKERHUB_USER',
            defaultValue: 'aminebounja',
            description: 'Nom d’utilisateur Docker Hub'
        )
        string(
            name: 'IMAGE_NAME',
            defaultValue: 'flask-cicd-app',
            description: 'Nom de l’image Docker'
        )
        string(
            name: 'APP_PORT',
            defaultValue: '5000',
            description: 'Port hôte exposé pour le conteneur déployé'
        )
    }

    environment {
        DOCKER_IMAGE = "${params.DOCKERHUB_USER}/${params.IMAGE_NAME}"
        IMAGE_TAG = "${env.BUILD_NUMBER}"
        CONTAINER_NAME = "flask-cicd-app"
        DOCKERHUB_CREDENTIALS_ID = "dockerhub-credentials"
    }

    stages {
        stage('1. Checkout GitHub') {
            steps {
                checkout scm
                sh '''
                    echo "Branche / Commit récupéré :"
                    git log -1 --oneline || true
                '''
            }
        }

        stage('2. Installer les dépendances') {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/pip install --upgrade pip
                    .venv/bin/pip install -r requirements-dev.txt
                '''
            }
        }

        stage('3. Exécuter les tests unitaires') {
            steps {
                sh '''
                    mkdir -p reports
                    .venv/bin/pytest -v --junitxml=reports/junit.xml
                '''
            }
        }

        stage('4. Construire l\'image Docker') {
            steps {
                sh '''
                    docker build \
                        --build-arg APP_VERSION="${IMAGE_TAG}" \
                        -t "${DOCKER_IMAGE}:${IMAGE_TAG}" \
                        -t "${DOCKER_IMAGE}:latest" \
                        .
                '''
            }
        }

        stage('5. Publier l\'image sur Docker Hub') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: env.DOCKERHUB_CREDENTIALS_ID,
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS'
                )]) {
                    sh '''
                        echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
                        docker push "${DOCKER_IMAGE}:${IMAGE_TAG}"
                        docker push "${DOCKER_IMAGE}:latest"
                        docker logout
                    '''
                }
            }
        }

        stage('6. Récupérer l\'image depuis Docker Hub') {
            steps {
                sh '''
                    docker rmi -f "${DOCKER_IMAGE}:${IMAGE_TAG}" || true
                    docker pull "${DOCKER_IMAGE}:${IMAGE_TAG}"
                '''
            }
        }

        stage('7. Déployer le conteneur Docker') {
            steps {
                sh '''
                    docker rm -f "${CONTAINER_NAME}" || true
                    docker run -d \
                        --name "${CONTAINER_NAME}" \
                        --restart unless-stopped \
                        -p "${APP_PORT}:5000" \
                        -e APP_VERSION="${IMAGE_TAG}" \
                        -e APP_ENV=production \
                        -e BUILD_NUMBER="${BUILD_NUMBER}" \
                        "${DOCKER_IMAGE}:${IMAGE_TAG}"
                '''
            }
        }

        stage('8. Vérifier l\'application') {
            steps {
                sh '''
                    chmod +x scripts/verify_deployment.sh
                    CONTAINER_NAME="${CONTAINER_NAME}" APP_PORT="${APP_PORT}" ./scripts/verify_deployment.sh
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'reports/junit.xml'
        }
        success {
            echo "Pipeline CI/CD terminé avec succès : ${DOCKER_IMAGE}:${IMAGE_TAG} déployé dans ${CONTAINER_NAME}."
        }
        failure {
            echo "Échec du pipeline CI/CD. Consultez les logs Jenkins et les rapports de tests."
        }
    }
}
